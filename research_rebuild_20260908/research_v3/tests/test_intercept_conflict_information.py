from fractions import Fraction as F

from research_v3.intercept_conflict_information import switch_cells,first_below,evaluate
from research_v3.medium_budget_problem import Z_LOW,Z_HIGH


def test_switch_merges_equal_roots_and_exposes_only_classified_cells():
    features=[(F(1),F(0)),(F(1),F(0)),(F(1),F(1))]
    groups,cells=switch_cells(features,[F(1)]*3,[F(1)],F(-3),F(0))
    assert len(groups)==2 and len(cells)==3
    assert groups[0]['keys']==[2] and groups[1]['keys']==[0,1]
    assert groups[0]['lower']==-1-Z_HIGH and groups[0]['upper']==-1-Z_LOW
    assert cells[1]==(-1-Z_LOW,-Z_HIGH)
    public={'features':features,'scales':[F(1)]*3,
            'objectives':[(F(0),F(0)),(F(1,2),F(1,2)),(F(3,4),F(3,4))]}
    counts=[]
    for low,high in cells:
        result=evaluate(public,(F(1),),(low+high)/2)
        assert not result['uncertain_keys']
        counts.append(len(result['feasible_keys']))
    assert counts==[3,2,0]


def test_monotone_search_excludes_equality_but_retains_first_drop_and_zero():
    values=[F(1),F(9,10),F(9,10),F(4,5),F(0)]
    assert first_below(len(values),values.__getitem__,F(9,10))==3
    assert first_below(3,values.__getitem__,F(9,10)) is None
    assert first_below(0,values.__getitem__,F(9,10)) is None
    assert first_below(5,values.__getitem__,F(1,10))==4


def test_positive_nested_hypervolume_drop_implies_no_common_high_quality_answer():
    public={'features':[(F(1),F(0)),(F(1),F(1))], 'scales':[F(1)]*2,
            'objectives':[(F(3,4),F(3,4)),(F(0),F(0))]}
    before=evaluate(public,(F(1),),F(-3))
    after=evaluate(public,(F(1),),F(-2))
    assert before['feasible_keys']==[0,1] and after['feasible_keys']==[0]
    assert 0<F(after['hypervolume_lower_exact'])<F(9,10)*F(before['hypervolume_lower_exact'])
