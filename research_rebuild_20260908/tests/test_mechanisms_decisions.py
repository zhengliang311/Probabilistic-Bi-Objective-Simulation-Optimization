import itertools
import numpy as np
import pytest
from research_v3.mechanisms import public_problem, MechanismEnvironment
from research_v3.decisions import hypervolume, optimal_portfolio


def test_portfolio_dynamic_program_matches_exhaustive():
    rng=np.random.default_rng(1982)
    for _ in range(15):
        f=rng.uniform(0,1,(9,2)); eligible=rng.random(9)>.25
        for q in (0,1,2,3):
            chosen,value=optimal_portfolio(f,eligible,q)
            values=[hypervolume(f[list(c)]) for k in range(q+1) for c in itertools.combinations(np.flatnonzero(eligible),k)]
            assert value==pytest.approx(max(values),abs=1e-12)
            assert value==pytest.approx(hypervolume(f[chosen]),abs=1e-12)


def test_raw_unique_and_public_dictionary():
    p=public_problem()
    assert len({tuple(k) for k in p.keys})==len(p.keys)
    assert np.max(np.abs(p.features[:,1:].mean(0)))<1e-12
    env=MechanismEnvironment(p,'sparse_aligned',0,0)
    env.simulate(0)
    with pytest.raises(ValueError): env.simulate(0)
    assert np.array_equal(p.features,public_problem().features)


def test_equal_moments_different_tails_and_common_design_noise():
    p=public_problem(); gauss=MechanismEnvironment(p,'sparse_aligned',2,3); tail=MechanismEnvironment(p,'skew_tail',2,3)
    g,t=gauss.evaluator_truth(),tail.evaluator_truth()
    assert np.array_equal(g['mean'],t['mean']) and np.array_equal(g['sd'],t['sd'])
    assert np.max(abs(g['probability']-t['probability']))>.05
    other=MechanismEnvironment(p,'sparse_aligned',2,3)
    a=gauss.simulate(15); gauss.simulate(9); other.simulate(9)
    assert other.simulate(15)==a
