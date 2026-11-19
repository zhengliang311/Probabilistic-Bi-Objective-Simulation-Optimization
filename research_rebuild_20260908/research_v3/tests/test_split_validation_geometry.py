from fractions import Fraction as F
from itertools import product

from research_v3.split_validation_geometry import split_keys,information_matrix,factor_comparison


def test_public_mod_four_partition_has_claimed_size_symmetry_and_affine_bases():
    indices=list(product(range(5),repeat=5))
    features=[(F(1),*(F(x,4) for x in row)) for row in indices]
    selection,validation=split_keys(features)
    assert len(selection)==782 and len(validation)==2343
    assert set(selection).isdisjoint(validation) and sorted(selection+validation)==list(range(3125))
    index={row:key for key,row in enumerate(indices)}
    for keys in (set(selection),set(validation)):
        assert all(index[tuple(4-v for v in indices[key])] in keys for key in keys)
    assert index[(0,)*5] in selection
    for j in range(5):
        assert index[tuple(4 if k==j else 0 for k in range(5))] in selection
        assert index[tuple(1 if k==j else 0 for k in range(5))] in validation
    assert index[(2,0,0,0,0)] in validation


def test_partitioned_information_retains_known_heteroscedastic_weights():
    features=[(F(1),F(0)),(F(1),F(1)),(F(1),F(2))]
    scales=[F(1),F(2),F(1)]
    whole=information_matrix(features,scales,[0,1,2])
    assert whole==((F(9,4),F(9,4)),(F(9,4),F(17,4)))
    a,b=information_matrix(features,scales,[0]),information_matrix(features,scales,[1,2])
    assert whole==tuple(tuple(x+y for x,y in zip(u,v)) for u,v in zip(a,b))


def test_standardized_comparison_adds_physical_quantile_once_and_uses_squared_signs():
    g={'scale_id':'fixture','selection_keys':[0],'validation_keys':[1],
       'h_exact':{'full':['1','1','1'],'validation':['1','4','9']},
       'scales_exact':['1','1','1'],'lambda_bin_indices':[1,1,1]}
    rows,summary=factor_comparison(g,F(2),{1:{'critical_upper_exact':'1'}})
    assert summary['extra_allowance_comparison_counts']=={'smaller':1,'equal':1,'larger':1}
    expected=F(1281551565545,10**12)+2
    for name in ('full_factor_interval','validation_factor_interval'):
        low,high=map(F,rows[1][name])
        assert low<=expected<=high
    assert summary['extra_allowance_ratio_range']==[.5,1.5]
