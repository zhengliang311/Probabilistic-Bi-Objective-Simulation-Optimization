"""Check new halfspace masses and their connection to the saved critical value."""
from fractions import Fraction as F
from pathlib import Path
import json
import time

import mpmath as mp
import audit_radial_quantile_calibration as common

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def strict_numeric_interval(saved, value):
    a, b = common.interval(saved)
    assert common.m(a) <= value <= common.m(b)


def run():
    started = time.perf_counter(); mp.mp.dps = 100
    folder = ROOT/'outputs/hemisphere_calibration'
    result = read(folder/'result.json'); engine = read(folder/'engine.json')
    inversion = read(folder/'inversion.json'); protocol = read(folder/'protocol.json')
    old = read(ROOT/'outputs/radial_quantile_calibration/result.json')
    old_check = read(ROOT/'reviews/radial_quantile_output_independent_audit.json')
    geometry = read(ROOT/result['geometry_source'])
    assert old_check['valid_for_fixed_design_simultaneous_upper_bound'] is True
    assert old_check['critical_upper_exact'] == old['final_upper_exact']
    assert result['status'] == inversion['status'] == 'completed'
    assert result['failure'] is inversion['failure'] is None
    assert engine['radial_distribution'] == 'half_chi5_plus_half_chi6'
    five = engine['chi5_records']; six = engine['chi6_records']
    mix = engine['hemisphere_records']; mixtures = {}
    strict_numeric_interval(engine['chi5_normalizer_interval'], mp.sqrt(2/mp.pi))
    for index, item in enumerate(five):
        assert item['chi5_id'] == index and item['precision'] == 80 and item['status'] == 'completed'
        h = common.m(item['h_exact'])
        assert h >= 0
        if h:
            tail = mp.erfc(h/mp.sqrt(2))
            correction = mp.sqrt(2/mp.pi)*mp.exp(-h*h/2)*(h+h*h*h/3)
            strict_numeric_interval(item['gaussian_tail_interval'], tail)
            strict_numeric_interval(item['correction_interval'], correction)
        strict_numeric_interval(item['sf_interval'], mp.gammainc(mp.mpf(5)/2, h*h/2, mp.inf, regularized=True))
    for index, item in enumerate(six):
        assert item['chi6_id'] == index and item['status'] == 'completed'
        q = common.m(item['q_exact']); u = q/2
        strict_numeric_interval(item['sf_interval'], mp.exp(-u)*(1+u+u*u/2))
    for index, item in enumerate(mix):
        assert item['hemisphere_id'] == index and item['status'] == 'completed'
        assert item['weights_exact'] == ['1/2', '1/2']
        h = F(item['h_exact']); assert h not in mixtures
        a, b = five[item['chi5_id']], six[item['chi6_id']]
        assert F(a['h_exact']) == h and F(b['q_exact']) == h*h
        assert item['chi5_sf_interval'] == a['sf_interval']
        assert item['chi6_sf_interval'] == b['sf_interval']
        raw = common.multiply(common.add(common.interval(a['sf_interval']), common.interval(b['sf_interval'])), (F(1,2), F(1,2)))
        common.encloses(item['sf_interval'], raw)
        mixtures[h] = item
    assert common.interval(mixtures[F(0)]['sf_interval']) == (F(1), F(1))
    tail = common.interval(mixtures[F(8)]['sf_interval'])
    assert 0 <= tail[0] <= tail[1] < F(1, 1000000)
    point_map = {row['point_id']: row for row in engine['point_records']}
    # The unchanged df=3119 implementation was independently checked previously.
    # Here its recorded arguments/IDs must connect to the new-mass integrands.
    point_connection = {'point_map': point_map}
    bracket = dict(protocol['initial_bracket']); assert bracket == inversion['initial_bracket']
    assert F(bracket['lower_exact']) == 0
    assert bracket['lower_cdf_interval'] == read(ROOT/'outputs/radial_quantile_calibration/preparation.json')['initial_bracket']['lower_cdf_interval']
    assert bracket['upper_exact'] == old['final_upper_exact']
    assert bracket['upper_cdf_interval'] == [old['final_bracket']['upper_cdf_interval'][0], '1']
    assert common.reliable_sign(bracket['lower_cdf_interval']) == 'below_target'
    assert common.reliable_sign(bracket['upper_cdf_interval']) == 'at_or_above_target'
    node_count = leaf_count = 0
    for query in inversion['query_records']:
        index = query['query_id']; c = F(query['critical_exact'])
        assert query['status'] == 'decided' and query['partial_record'] is None
        assert query['bracket_before'] == bracket
        assert c == (F(bracket['lower_exact'])+F(bracket['upper_exact']))/2
        state = read(folder/'queries'/f'query{index:03d}.json')
        assert state['distribution'] == 'halfspace_projection_chi5_chi6_mixture'
        nodes = state['nodes']; bounds = {}; leaf_ids = []
        for node in reversed(nodes):
            left, right = map(F, node['box']); assert 0 <= left < right <= 8
            mass = node['radial_mass_record']; assert mass['distribution'] == 'half_chi5_plus_half_chi6'
            endpoints = [mixtures[h] for h in (left, right)]
            assert mass['hemisphere_point_ids'] == [item['hemisphere_id'] for item in endpoints]
            assert mass['endpoint_components'] == endpoints
            assert mass['left_survival_interval'] == endpoints[0]['sf_interval']
            assert mass['right_survival_interval'] == endpoints[1]['sf_interval']
            difference = common.subtract(*(common.interval(item['sf_interval']) for item in endpoints))
            common.encloses(mass['raw_mass_interval'], difference)
            raw = common.interval(mass['raw_mass_interval'])
            probability = (max(F(0), raw[0]), min(F(1), raw[1]))
            assert common.interval(mass['mass_interval']) == common.interval(node['mass_interval']) == probability
            sfs = []
            for h, endpoint in zip((left, right), node['endpoint_records']):
                ratio = common.check_ratio(endpoint['ratio'], h, c, geometry)
                argument, sf = common.check_sf(endpoint['chi_square_sf'], point_connection)
                common.encloses(argument, common.multiply((F(3119), F(3119)), common.square(ratio)))
                sfs.append(sf)
            integrand = (sfs[1][0], sfs[0][1]); assert common.interval(node['integrand_interval']) == integrand
            intrinsic = common.interval(node['intrinsic_bounds'][0])
            common.encloses(intrinsic, common.multiply(integrand, probability))
            if node['children']:
                a, b = (nodes[i] for i in node['children'])
                assert a['parent_id'] == b['parent_id'] == node['id']
                assert F(a['box'][0]) == left and F(a['box'][1]) == F(b['box'][0]) and F(b['box'][1]) == right
                combined = common.add(bounds[a['id']], bounds[b['id']])
                effective = (max(intrinsic[0], combined[0]), min(intrinsic[1], combined[1]))
            else:
                effective = intrinsic; leaf_ids.append(node['id'])
            assert common.interval(node['effective_bounds'][0]) == effective
            bounds[node['id']] = effective
        assert nodes[0]['parent_id'] is None and list(map(F, nodes[0]['box'])) == [F(0), F(8)]
        assert sorted(leaf_ids) == state['leaf_ids'] and len(leaf_ids) == state['leaf_count']
        inside = bounds[0]; full = (inside[0], min(F(1), inside[1]+tail[1]))
        assert common.interval(state['tail_mass_interval']) == tail
        assert F(state['tail_mass_upper_exact']) == tail[1]
        assert common.interval(state['inside_probability_bounds'][0]) == inside
        assert common.interval(state['probability_bounds'][0]) == full
        assert common.interval(query['final_summary']['probability_bounds'][0]) == full
        assert common.interval(query['decision_cdf_interval']) == full
        sign = common.reliable_sign(full); assert query['decision'] == sign != 'undetermined'
        endpoint = 'lower' if sign == 'below_target' else 'upper'
        bracket[endpoint+'_exact'] = str(c); bracket[endpoint+'_cdf_interval'] = query['decision_cdf_interval']
        bracket[endpoint+'_source'] = {'kind': 'radial_query', 'query_id': index}
        assert query['bracket_after'] == bracket
        node_count += len(nodes); leaf_count += len(leaf_ids)
    assert bracket == inversion['final_bracket'] == result['final_bracket']
    assert common.reliable_sign(bracket['upper_cdf_interval']) == 'at_or_above_target'
    assert common.reliable_sign(bracket['lower_cdf_interval']) == 'below_target'
    upper = F(bracket['upper_exact']); width = upper-F(bracket['lower_exact'])
    assert F(result['final_upper_exact']) == upper < F(old['final_upper_exact'])
    assert F(result['critical_bracket_width_exact']) == width <= F(1,100)
    assert result['radial_critical_precision_met'] is True
    cost = engine['counts']; assert cost == result['final_engine_counts']
    assert cost['point_attempts'] == len(point_map) <= 8192
    assert cost['node_completed'] == cost['node_attempts'] == node_count
    assert leaf_count == inversion['cumulative_leaf_count'] == result['cumulative_leaf_count'] <= 65536
    for prefix, records in [('chi5', five), ('hemisphere', mix)]:
        assert cost[prefix+'_formula_attempts'] == cost[prefix+'_formula_completed'] == len(records)
        assert cost[prefix+'_formula_failed'] == 0
        assert cost[prefix+'_sf_requests'] == cost[prefix+'_cache_hits']+len(records)
    assert 0 < result['compute_seconds'] < 600 and not engine['budget_events']
    assert result['new_simulation_evaluations'] == 0
    return {'status': 'passed', 'valid_for_fixed_design_simultaneous_upper_bound': True,
            'critical_upper_exact': str(upper), 'critical_bracket_width_exact': str(width),
            'chi5_values_checked': len(five), 'chi6_components_checked': len(six),
            'mixtures_checked': len(mix), 'nodes_with_verified_new_mass': node_count,
            'terminal_leaves_checked': leaf_count, 'query_decisions_checked': len(inversion['query_records']),
            'tail_mass_upper_exact': str(tail[1]), 'df3119_recurrences_rechecked': 0,
            'public_geometry_recomputed': False, 'new_integrals_executed': 0,
            'new_simulation_evaluations': 0, 'elapsed_seconds': time.perf_counter()-started,
            'scope': 'Same fixed Gaussian design and known relative variance; checks new halfspace masses and their CDF/critical-value connections.'}


if __name__ == '__main__':
    checked = run()
    output = ROOT/'reviews/hemisphere_calibration_check.json'
    with output.open('x', encoding='utf-8') as stream:
        json.dump(checked, stream, ensure_ascii=False, indent=2)
    print(json.dumps(checked, ensure_ascii=False))
