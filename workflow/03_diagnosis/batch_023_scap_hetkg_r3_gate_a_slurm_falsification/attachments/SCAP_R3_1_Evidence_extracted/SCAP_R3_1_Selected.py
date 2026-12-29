"""Direct execution of selected test functions after applying both the adaptive core and the optional test migration.
This is a supplement to pytest, not a pytest result. Run at checkout root with python -W error.
"""
import ast,sys,inspect
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
src=Path.cwd()/'s_hetmoo_2026'
sys.path.insert(0,str(src))
from s_hetmoo_scap import runner,acquisition_report as acquisition,variance_event as variance
from s_hetmoo_scap.mean_proposals import Archive,MeanModel,initial_design
from s_hetmoo_scap.acquisition_report import Plan
from s_hetmoo_scap.variance_event import Event,Variance,gaussian,guard
from s_hetmoo_cov.coverage_dp import solve_coverage_all_deletions
from benchmarks.synthetic_suite import build_synthetic_suite
from types import SimpleNamespace
from numpy.testing import assert_allclose,assert_array_equal
import numpy as np
from scipy.special import ndtr,ndtri
path=src/'s_hetmoo_scap'/'test_scap_hetkg.py'
names=['problem','replicated','tiny_plan','test_prequential_expert_weights_and_frozen_rows',
       'test_paid_odds_boundary_and_gaussian_envelope','test_stress_extreme_margins_uncertain_opening_and_deterministic_threshold',
       'test_immediate_kg_equal_cost_opposite_payment_class','test_plan_anchors_paid_and_candidate_event_probabilities',
       'test_event_after_discretionary_pair_and_singleton','test_no_cross_site_var_production_mean_and_event',
       'test_no_cross_site_var_plans_with_shared_mean_information','test_microgrid_clamped_plateau_initialization_and_stress_envelope']
nodes={n.name:n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}
for name in names:
    node=nodes[name]
    node.decorator_list=[]
    exec(compile(ast.Module([node],type_ignores=[]),str(path),'exec'))
n=0
for name in names[3:]:
    fn=globals()[name]
    params=inspect.signature(fn).parameters
    variants=[dict(route=t) for t in 'ABC'] if 'route' in params else [dict(v=x) for x in [0.,1e-12]] if 'v' in params else [{}]
    for kw in variants:
        with ExitStack() as stack:
            if 'monkeypatch' in params:
                kw['monkeypatch']=SimpleNamespace(setattr=lambda obj,key,value: stack.enter_context(patch.object(obj,key,value)))
            fn(**kw)
            n+=1
    print(name,len(variants),'passed')
print(n,'selected direct executions passed')