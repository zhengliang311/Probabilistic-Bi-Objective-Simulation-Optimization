"""Independent result-only arithmetic; no producer imports, response reads, or RNG."""
import hashlib
import json
import math
from fractions import Fraction as F
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / 'outputs/sampling_design_performance'
OUT = BASE / 'reviews/sampling_design_performance_results_interpretation_check.json'
METHODS = ('existing_fixed_order', 'greedy_information_order')
RHO = ('1/2', '4/5', '9/10', '1')
NS = (60, 240, 960)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_mean(values):
    return sum(values, F(0)) / len(values)


def check_float_statistics(saved, values):
    mean = exact_mean(values)
    variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    expected = dict(mean=float(mean), sample_standard_deviation=math.sqrt(float(variance)),
                    pointwise_monte_carlo_standard_error=math.sqrt(float(variance) / len(values)),
                    minimum=float(min(values)), maximum=float(max(values)))
    for key, value in expected.items():
        assert math.isclose(saved[key], value, rel_tol=2e-13, abs_tol=2e-13), (key, saved[key], value)


def paired_p(b, c):
    m = b + c
    return min(F(1), F(2 * sum(math.comb(m, j) for j in range(min(b, c) + 1)), 2 ** m))


def main():
    assert not OUT.exists(), 'Refuse to overwrite an independent check.'
    rows, summary, complete = (read(SRC / x) for x in ('results.json', 'summary.json', 'complete.json'))
    assert complete['status'] == summary['status'] == 'completed'
    for stem in ('results', 'summary'):
        assert complete[stem + '_sha256'] == sha(SRC / (stem + '.json'))
    by = {(r['world_index'], r['replication'], r['method'], r['budget']): r for r in rows}
    expected = {(w, rep, method, n) for w in range(3) for rep in range(64) for method in METHODS for n in NS}
    assert len(rows) == len(by) == 1152 and set(by) == expected
    geom_original = BASE / 'outputs/medium_budget_development/geometry.json'
    geom_copy = SRC / 'evaluation_inputs/geometry.json'
    expected_geom_sha = '2b4ca43c4e54d31e2c2c515711b503b66cf46aa3605fe985aadc2e346c68d05f'
    assert sha(geom_original) == sha(geom_copy) == expected_geom_sha
    geometry = read(geom_copy)
    h0 = {w: F(geometry['worlds'][w]['optimum_lower_exact']) for w in range(3)}
    for w in range(3):
        assert h0[w] == F(geometry['worlds'][w]['optimum_upper_exact']) > 0
    for r in rows:
        assert type(r['unsafe']) is bool and type(r['empty']) is bool
        assert not (r['unsafe'] and r['empty'])
        hv = F(r['feasible_hypervolume_exact'])
        ratio = F(r['relative_hypervolume_exact'])
        assert 0 <= ratio <= 1 and hv / h0[r['world_index']] == ratio
        assert F(r['feasible_hypervolume_loss_exact']) == h0[r['world_index']] - hv
        assert set(r['safe_quality_success']) == set(RHO)
        for rho in RHO:
            assert type(r['safe_quality_success'][rho]) is bool
            assert r['safe_quality_success'][rho] == (not r['unsafe'] and not r['empty'] and ratio >= F(rho))
    assert len(summary['cells']) == 18
    cells = {(c['world_index'], c['budget'], c['method']): c for c in summary['cells']}
    assert len(cells) == 18
    table = []
    for (w, n, method), cell in cells.items():
        group = [by[w, rep, method, n] for rep in range(64)]
        for name in ('unsafe', 'empty'):
            assert cell[name]['count'] == sum(r[name] for r in group)
            assert cell[name]['proportion'] == cell[name]['count'] / 64
        counts = {rho: sum(r['safe_quality_success'][rho] for r in group) for rho in RHO}
        assert all(cell['success'][rho]['count'] == counts[rho] for rho in RHO)
        assert cell['safe_nonempty_count'] == sum(not r['unsafe'] and not r['empty'] for r in group)
        for field in ('feasible_hypervolume', 'relative_hypervolume', 'feasible_hypervolume_loss'):
            vals = [F(r[field + '_exact']) for r in group]
            assert F(cell['mean_' + field + '_exact']) == exact_mean(vals)
            check_float_statistics(cell[field + '_statistics'], vals)
        assert cell['mean_accepted_count'] == sum(r['accepted_count'] for r in group) / 64
        for field, saved in [('empty_parameter_intersection', 'empty_parameter_intersection_count'),
                             ('numerical_abstention', 'numerical_abstention_count'),
                             ('ambiguous_numeric_designs_abstained', 'ambiguous_numeric_designs_abstained'),
                             ('nonconverged_design_count', 'nonconverged_design_count_total'),
                             ('missing_finite_lower_count', 'missing_finite_lower_count_total'),
                             ('reliable_point_evaluations', 'reliable_point_evaluations_total'),
                             ('complete_risk_grid_design_count', 'complete_risk_grid_design_count_total')]:
            assert cell[saved] == sum(r[field] for r in group)
        table.append(dict(world_index=w, budget=n, method=method, successes=counts,
                          empty=cell['empty']['count'], unsafe=cell['unsafe']['count'],
                          mean_relative_hypervolume_exact=cell['mean_relative_hypervolume_exact']))
    pairs = summary['paired_method_comparisons']
    assert len(pairs) == 36 and len({(p['world_index'], p['budget'], p['rho']) for p in pairs}) == 36
    positive_means = set()
    for p in pairs:
        w, n, rho = p['world_index'], p['budget'], p['rho']
        old = [by[w, rep, METHODS[0], n] for rep in range(64)]
        new = [by[w, rep, METHODS[1], n] for rep in range(64)]
        both = sum(a['safe_quality_success'][rho] and b['safe_quality_success'][rho] for a, b in zip(old, new))
        b = sum(not a['safe_quality_success'][rho] and q['safe_quality_success'][rho] for a, q in zip(old, new))
        c = sum(a['safe_quality_success'][rho] and not q['safe_quality_success'][rho] for a, q in zip(old, new))
        assert (p['both_success'], p['greedy_only_success'], p['existing_only_success'], p['both_failure']) == (both, b, c, 64-both-b-c)
        assert F(p['paired_difference_exact']) == F(b-c, 64)
        for field in ('feasible_hypervolume', 'relative_hypervolume'):
            vals = [F(q[field + '_exact']) - F(a[field + '_exact']) for a, q in zip(old, new)]
            assert F(p['paired_' + field + '_difference_exact']) == exact_mean(vals)
            check_float_statistics(p['paired_' + field + '_difference_statistics'], vals)
            if field == 'relative_hypervolume' and exact_mean(vals) > 0:
                positive_means.add((w, n))
    budget_pairs = summary['paired_budget_comparisons']
    assert len(budget_pairs) == 48
    assert len({(p['world_index'], p['method'], p['low_budget'], p['high_budget'], p['rho']) for p in budget_pairs}) == 48
    worsening_pairs = []
    for p in budget_pairs:
        w, method, lo, hi, rho = (p[x] for x in ('world_index', 'method', 'low_budget', 'high_budget', 'rho'))
        assert (lo, hi) in ((60, 240), (240, 960))
        old = [by[w, rep, method, lo] for rep in range(64)]
        new = [by[w, rep, method, hi] for rep in range(64)]
        b = sum(not a['safe_quality_success'][rho] and q['safe_quality_success'][rho] for a, q in zip(old, new))
        c = sum(a['safe_quality_success'][rho] and not q['safe_quality_success'][rho] for a, q in zip(old, new))
        assert (p['improved'], p['worsened'], p['same']) == (b, c, 64-b-c)
        assert F(p['paired_difference_exact']) == F(b-c, 64)
        for field in ('feasible_hypervolume', 'relative_hypervolume'):
            vals = [F(q[field + '_exact']) - F(a[field + '_exact']) for a, q in zip(old, new)]
            assert F(p['paired_' + field + '_difference_exact']) == exact_mean(vals)
            if field == 'relative_hypervolume':
                check_float_statistics(p['paired_relative_hypervolume_difference_statistics'], vals)
        if c:
            worsening_pairs.append({k:p[k] for k in ('world_index','method','low_budget','high_budget','rho','worsened')})
    tests = summary['primary_rho_09_tests']
    assert len(tests) == 9 and {(p['world_index'],p['budget']) for p in tests} == {(w,n) for w in range(3) for n in NS}
    exact_ps = []
    for p in tests:
        assert p['rho'] == '9/10'
        match = next(q for q in pairs if (q['world_index'],q['budget'],q['rho']) == (p['world_index'],p['budget'],'9/10'))
        b, c = match['greedy_only_success'], match['existing_only_success']
        assert p['greedy_only_success'] == b and p['existing_only_success'] == c
        assert p['discordant_pairs'] == b+c
        value = paired_p(b,c)
        assert F(p['p_two_sided_exact']) == value
        exact_ps.append((value,p['world_index'],p['budget'],p))
    running = F(0)
    for rank, (value,w,n,p) in enumerate(sorted(exact_ps, key=lambda a:a[:3]),1):
        running = min(F(1), max(running,(10-rank)*value))
        assert F(p['holm_adjusted_p_exact']) == running
        assert p['holm_sorted_rank'] == rank
        assert p['reject_familywise_05'] == (running <= F(1,20))
        assert p['greedy_improvement_significant'] == (running <= F(1,20) and p['greedy_only_success'] > p['existing_only_success'])
        assert p['greedy_deterioration_significant'] == (running <= F(1,20) and p['greedy_only_success'] < p['existing_only_success'])
    evidence = []
    exact_ratios = (F(3331,3578),F(15332,16749),F(49896,55205))
    exact_keys = ([20,1630,2765],[395,1646,2920],[521,1796,3070])
    for w in range(3):
        records = geometry['worlds'][w]['margin_restricted_optima']
        row = next(g for g in records if F(g['additional_quantile_margin']) == F(1,20))
        assert row['uncertain_count'] == 0
        lower, upper = F(row['optimum_lower_exact']),F(row['optimum_upper_exact'])
        assert lower == upper and lower/h0[w] == exact_ratios[w] > F(9,10)
        assert row['optimizer_keys'] == exact_keys[w]
        evidence.append(dict(world_index=w, source_field=f'worlds[{w}].margin_restricted_optima[additional_quantile_margin=1/20]',
                             h0_exact=str(h0[w]),margin_optimum_exact=str(lower),ratio_exact=str(lower/h0[w]),
                             optimizer_keys=row['optimizer_keys'], uncertain_count=0))
    assert summary['new_scalar_responses'] == 192*(960+960-293) == 312384
    assert summary['unique_method_key_reads'] == summary['new_statistics_updates'] == 192*2*960 == 368640
    assert summary['view_response_reads'] == 192*2*sum(NS) == 483840
    assert summary['repeated_budget_view_reads'] == 192*2*(60+240) == 115200
    assert summary['new_recommendations'] == 1152
    assert summary['new_independent_confirmation_samples'] == 0
    sources = [SRC/'results.json', SRC/'summary.json', SRC/'complete.json',geom_original,geom_copy,
               Path(__file__),BASE/'reviews/sampling_design_performance_results_interpretation.md',
               BASE/'reviews/high_quality_acceptance_gap_diagnostic_candidate.md',
               BASE/'reviews/sampling_design_performance_numerical_status_review.md',
               BASE/'reviews/sampling_design_performance_numerical_status_review.json']
    report = dict(status='PASS',scope='Independent complete saved-result arithmetic and existing geometry evidence; not a second raw-response or directed-numerics audit.',
                  production_imports=0,raw_response_values_read=0,new_rng_calls=0,new_recommendations=0,
                  checked_records=1152,checked_cells=18,checked_method_pairs=36,checked_budget_pairs=48,checked_primary_tests=9,
                  pointwise_CP_intervals='Retained from saved summary, not independently reinverted by this arithmetic check.',
                  all_primary_exact_p_one=all(x[0]==1 for x in exact_ps),all_primary_holm_p_one=all(F(p['holm_adjusted_p_exact'])==1 for p in tests),
                  positive_mean_relative_hv_method_pairs=len(positive_means),budget_pairs_with_worsening=worsening_pairs,
                  unsafe_records=[{k:r[k] for k in ('world_index','replication','method','budget','relative_hypervolume_exact','recommendation_path')} for r in rows if r['unsafe']],
                  empty_recommendations=sum(r['empty'] for r in rows),
                  nonconverged_design_records=sum(r['nonconverged_design_count'] for r in rows),
                  complete_risk_grid_design_count=sum(r['complete_risk_grid_design_count'] for r in rows),
                  reliable_point_evaluations=sum(r['reliable_point_evaluations'] for r in rows),
                  margin_evidence=evidence,prior_ratio_used_as_p6_guarantee=False,cells=table,
                  source_hashes={str(p.relative_to(BASE)).replace('\\','/'):sha(p) for p in sources})
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','checked_records','checked_cells','checked_method_pairs','checked_budget_pairs','checked_primary_tests','empty_recommendations','nonconverged_design_records')},ensure_ascii=False))


if __name__ == '__main__':
    main()
