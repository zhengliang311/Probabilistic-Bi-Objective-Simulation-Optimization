import uuid
from pathlib import Path
from research_v3.mechanisms import public_problem
import run_research


def test_fixed_panel_keeps_failed_methods_and_abstentions(monkeypatch):
    folder=Path(__file__).resolve().parents[1]/'audit'/'runner_failure_tests'/str(uuid.uuid4())
    def fail(*args,**kwargs):raise FloatingPointError('Injected numerical failure')
    monkeypatch.setattr(run_research,'fit_model',fail)
    rows=run_research.fixed_study(public_problem(),'skew_tail',0,0,
                                 {'budgets':[12],'regularization':.05,'max_iter':1},folder)
    assert len(rows)==4
    assert all(r['abstained'] and not r['converged'] and r['numerical_exception'] for r in rows)
    assert all(r['unseen_probability_mae'] is None and r['simulation_calls']==12 for r in rows)
    assert all(r['q_hypervolume_regret']==r['optimal_true_q_hypervolume'] for r in rows)
