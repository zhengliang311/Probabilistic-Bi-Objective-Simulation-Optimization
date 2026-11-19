"""One-time transparent adaptation of preserved sampling and execution sources."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for name in ('full_domain_budget_performance.py','run_full_domain_budget_performance.py'):
    if (root/'research_v3'/name).exists():
        raise FileExistsError('One-time scaffold already exists; preserve final sources: '+name)
old = (root/'research_v3/sampling_design_performance.py').read_text(encoding='utf-8')
sampler = old[:old.index('def exact_conditional_pvalue')]
sampler = sampler.replace("METHODS = ('existing_fixed_order', 'greedy_information_order')\nBUDGETS = (60, 240, 960)", "METHODS = ('existing_fixed_order', 'greedy_information_order', 'full_domain')\nVIEWS = ((METHODS[0],960), (METHODS[1],960), (METHODS[2],3125))\nBUDGETS = (960,3125)")
sampler = sampler.replace('NAMESPACE = (20260909, 1300913)', 'NAMESPACE = (20260910, 1500910)')
sampler = sampler.replace('                 budgets=BUDGETS, normal_source=None):', '                 normal_source=None):')
start = sampler.index('        budgets = tuple(budgets)')
end = sampler.index('        self.world_index', start)
sampler = sampler[:start]+'''        _require(len(self._features) == 3125, 'Require the full 3125-design domain')
        _require(set(orders) == set(METHODS), 'Supply exactly the three authenticated views')
        order_copy = {m: tuple(orders[m]) for m in METHODS}
        for method, n in VIEWS:
            keys = order_copy[method]
            _require(len(keys) == n and len(set(keys)) == n
                     and all(type(k) is int and 0 <= k < 3125 for k in keys),
                     'Each fixed view must contain its declared distinct design keys')
        _require(order_copy['full_domain'] == tuple(range(3125)),
                 'Full-domain accumulation must follow ascending design keys')
        self._orders = order_copy
        self._used_views = set()
'''+sampler[end:]
sampler = sampler.replace("method in METHODS and type(budget) is int and budget in self._budgets", "type(budget) is int and (method,budget) in VIEWS and (method,budget) not in self._used_views")
sampler = sampler.replace("        keys = self._orders[method][:budget]", "        self._used_views.add((method,budget))\n        keys = self._orders[method]")
sampler = sampler.replace('prefix, never the sampler', 'view, never the sampler').replace('two authenticated fixed orders', 'three authenticated views')
helpers = old[old.index('def exact_conditional_pvalue'):old.index('def summarize_results')]
validate = old[old.index('    rows = tuple(rows)',old.index('def summarize_results')):old.index('    cells, pairs, budget_pairs, tests')]
validate = validate.replace('1152','576').replace('for n in BUDGETS for method in METHODS','for method,n in VIEWS')
cell_start = old.index('                chosen = [index')
cell_end = old.index('            old = [index',cell_start)
cells = '\n'.join(line[4:] for line in old[cell_start:cell_end].split('\n'))
summary = '''def summarize_results(rows):
    """Complete 576-row fresh panel; six exact paired tests fixed before draws."""
'''+validate+'''    cells, pairs, tests = [], [], []
    for w in range(3):
        for method,n in VIEWS:
'''+cells+'''
        full = [index[w,r,3125,'full_domain'] for r in range(64)]
        for method,n in VIEWS[:2]:
            prefix = [index[w,r,n,method] for r in range(64)]
            differences = {field: [F(b[field+'_exact'])-F(a[field+'_exact'])
                for a,b in zip(prefix,full)] for field in ('feasible_hypervolume','relative_hypervolume')}
            for rho in RHOS:
                a,b = [x['safe_quality_success'][rho] for x in prefix], [x['safe_quality_success'][rho] for x in full]
                first = sum(y and not x for x,y in zip(a,b))
                second = sum(x and not y for x,y in zip(a,b))
                both = sum(x and y for x,y in zip(a,b))
                pair = {'world_index':w,'prefix_method':method,'prefix_budget':n,'full_budget':3125,
                    'rho':rho,'replications':64,'full_only_success':first,'prefix_only_success':second,
                    'both_success':both,'both_failure':64-first-second-both,
                    'paired_difference_exact':str(F(first-second,64)), 'paired_difference':(first-second)/64,
                    'comparison_role':'primary' if rho==PRIMARY_RHO else 'prespecified_secondary_no_new_hypothesis_test'}
                for field,values in differences.items():
                    pair['paired_'+field+'_difference_exact'] = _mean_exact(values)
                    pair['paired_'+field+'_difference_statistics'] = _moments(values)
                    pair[field+'_worsened_count'] = sum(v<0 for v in values)
                    pair[field+'_equal_count'] = sum(v==0 for v in values)
                    pair[field+'_improved_count'] = sum(v>0 for v in values)
                pairs.append(pair)
                if rho == PRIMARY_RHO:
                    tests.append({k:pair[k] for k in ('world_index','prefix_method','prefix_budget','full_budget','rho',
                        'full_only_success','prefix_only_success')} | {'p_exact':str(exact_conditional_pvalue(first,second))})
    adjustments = holm_adjust([F(t['p_exact']) for t in tests])
    for test,adjustment in zip(tests,adjustments):
        test.update(adjustment)
    return {'cells':cells,'budget_pairs':pairs,'primary_tests':tests,
        'primary_analysis':{'rho':PRIMARY_RHO,'test':'two-sided exact conditional McNemar',
            'family_size':6,'multiplicity':'Holm','family_error_exact':str(PRIMARY_FAMILY_ERROR),
            'secondary_rhos':[r for r in RHOS if r != PRIMARY_RHO],'zero_discordance_p_exact':'1'},
        'summary_scope':'fresh noises for three fixed worlds; two N960 views versus one shared N3125 view',
        'pointwise_interval_scope':'ordinary 95% Clopper-Pearson per condition; not simultaneous over all rows',
        'replication_scope':'192 world/replication identities; three views are paired, not independent samples',
        'risk_scope':'single fixed-N ideal-model delta=.05; not simultaneous across three views or an anytime result'}
'''
(root/'research_v3/full_domain_budget_performance.py').write_text(sampler+helpers+summary,encoding='utf-8')

oldrunner=(root/'research_v3/run_sampling_design_performance.py').read_text(encoding='utf-8')
runner=oldrunner.replace('from .regression_lr_information import recommend_from_snapshot', 'from .full_domain_lr_information import recommend_from_snapshot\nfrom .full_domain_lr_calibration import critical_values')
runner=runner.replace('from .sampling_design_performance import SharedResponseCache, METHODS, BUDGETS, NAMESPACE, summarize_results', 'from .full_domain_budget_performance import SharedResponseCache, METHODS, VIEWS, BUDGETS, NAMESPACE, summarize_results')
a=runner.index("AUDITOR = ");b=runner.index('\n\ndef within_root',a)
runner=runner[:a]+'''AUDITOR = 'reviews/audit_full_domain_budget.py'
PREVIOUS = 'outputs/sampling_design_performance'
PRESERVATION = 'audit/full_domain_budget_preservation_precheck.json'
SOURCES = (
    'research_v3/full_domain_budget_performance.py','research_v3/run_full_domain_budget_performance.py',
    'research_v3/full_domain_lr_calibration.py','research_v3/full_domain_lr_information.py',
    'research_v3/regression_information.py','research_v3/regression_lr_information.py',
    'research_v3/regression_lr_distribution.py','research_v3/regression_distributions.py',
    'research_v3/budget_distributions.py','research_v3/certified_numeric.py','research_v3/budget_hypervolume.py',
    'research_v3/run_regression_information.py','research_v3/run_regression_lr.py',
    'research_v3/tests/test_full_domain_budget_performance.py',
    'research_v3/tests/test_full_domain_budget_performance_runner.py',
    'research_v3/tests/test_full_domain_lr_calibration.py','research_v3/tests/test_full_domain_lr_information.py',
    'reviews/full_domain_budget_protocol.md','reviews/full_domain_budget_theory_contract.md',
    'reviews/acceptance_gap_next_study_candidate.md', AUDITOR,
)
''' +runner[b:]
a=runner.index('    pins = dict(PINS)');b=runner.index('    output.mkdir(',a)
runner=runner[:a]+'''    preservation = load(ROOT/PRESERVATION)
    if preservation['status'] != 'passed':
        raise ValueError('Historical preservation check must pass')
    names = (PRESERVATION,'audit/acceptance_gap_delivery_validation.json',
        PREVIOUS+'/ready.json',PREVIOUS+'/public_model.json',PREVIOUS+'/orders.json',
        PREVIOUS+'/prepared_designs.json',PREVIOUS+'/calibration.json',
        PREVIOUS+'/evaluation_inputs/geometry.json','reviews/sampling_design_performance_output_independent_audit.json')
    pins = {name:sha(ROOT/name) for name in names}
    previous_ready = load(ROOT/PREVIOUS/'ready.json')
    check_hashes(ROOT/PREVIOUS,previous_ready['input_hashes'])
    check_hashes(ROOT,previous_ready['new_source_hashes'])
    check_hashes(ROOT/PREVIOUS/'source_snapshot',previous_ready['new_source_hashes'])
    if load(ROOT/names[-1])['status'] != 'passed':
        raise ValueError('Previous performance independent audit must have passed')
    record = load(ROOT/PREVIOUS/'public_model.json')
    public = public_model(record)
    orders = load(ROOT/PREVIOUS/'orders.json') | {'full_domain':list(range(3125))}
    if len(public.features)!=3125 or len(set(public.features))!=3125:
        raise ValueError('Require unchanged full five-dimensional domain')
    old_prepared = load(ROOT/PREVIOUS/'prepared_designs.json')
    prepared = {m:{} for m in METHODS}
    for method,n in VIEWS:
        if len(orders[method])!=n or len(set(orders[method]))!=n:
            raise ValueError('Require declared distinct fixed design keys')
        design = prepare_design(public,orders[method])
        rec = design.as_dict()
        if method != 'full_domain' and rec != old_prepared[method][str(n)]:
            raise ValueError('An existing N960 prepared design changed')
        prepared[method][str(n)] = rec
    overlap = len(set(orders[METHODS[0]]) & set(orders[METHODS[1]]))
    if overlap != 293:
        raise ValueError('Unexpected N960 paired overlap')
    calibration_tick = time.monotonic()
    calibration = {'960':critical_values(960,reused_record=load(ROOT/PREVIOUS/'calibration.json')['960']),
                   '3125':critical_values(3125)}
    calibration_seconds = time.monotonic()-calibration_tick
'''+runner[b:]
runner=runner.replace("    shutil.copyfile(ROOT/LR/'calibration.json', output/'calibration.json')", "    save(output/'calibration.json',calibration)")
runner=runner.replace("ROOT/LR/'evaluation_inputs/geometry.json'", "ROOT/PREVIOUS/'evaluation_inputs/geometry.json'")
runner=runner.replace("'methods': METHODS, 'budgets': BUDGETS", "'methods': METHODS, 'views':VIEWS, 'budgets': BUDGETS")
runner=runner.replace("'maximum_union_size': 1627, 'overlap_by_budget': overlap", "'maximum_union_size': 3125, 'N960_overlap': overlap")
for a,b in [('312384','600000'),('368640','968640'),('483840','968640'),('115200','0'),('1152','576'),("'primary_tests': 9","'primary_tests': 6")]:
    runner=runner.replace(a,b)
runner=runner.replace("'new_scalar_calls': 0,\n        'old_response", "'calibration_seconds':calibration_seconds, 'new_scalar_calls': 0,\n        'old_response")
a=runner.index('        for method in METHODS:\n            statistics');b=runner.index('        event(journal, identity',runner.index('                body_guard(start)',a))
block=runner[a:b]
block=block.replace('        for method in METHODS:\n            statistics = RegressionStatistics(public)\n            for n in BUDGETS:\n','        for method,n in VIEWS:\n            statistics = RegressionStatistics(public)\n')
lines=block.splitlines()
block='\n'.join(line[4:] if i>=2 else line for i,line in enumerate(lines))+'\n'
runner=runner[:a]+block+runner[b:]
runner=runner.replace('all_six_recommendations_saved','all_three_recommendations_saved').replace('all six persisted decisions','all three persisted decisions')
runner=runner.replace('designs = {m: {n: load_prepared_design(public, prepared[m][str(n)]) for n in BUDGETS} for m in METHODS}', 'designs = {m:{n:load_prepared_design(public,prepared[m][str(n)])} for m,n in VIEWS}')
runner=runner.replace('for n in BUDGETS for m in METHODS','for m,n in VIEWS').replace('1627*REPLICATIONS','3125*REPLICATIONS')
(root/'research_v3/run_full_domain_budget_performance.py').write_text(runner,encoding='utf-8')
print('Created two new modules; old files untouched. Review and tests required before preparation.')
