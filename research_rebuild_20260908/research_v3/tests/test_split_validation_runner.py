from fractions import Fraction as F
from io import StringIO
import json

from research_v3.regression_information import RegressionPublicProblem
from research_v3.run_split_validation_development import partition_responses,evaluate_subset


def public_fixture():
    return RegressionPublicProblem(features=((1,),(1,),(1,)),scales=(1,2,1),offsets=(0,0,0),
        objectives=((0,F(1,2)),(F(1,2),0),(F(3,4),F(3,4))))


def test_stream_partition_does_not_fit_validation_data_or_use_generator_column():
    public=public_fixture()
    def parse(values):
        stream=StringIO('\n'.join(json.dumps(['not a generator value',float(y).hex()]) for y in values))
        counts={'response_records_read':0,'statistics_updates':0}
        selected,validation=partition_responses(stream,public,[0],counts)
        return selected,validation,counts
    a,va,ca=parse([2,3,4]);b,vb,cb=parse([2,300,-400])
    assert a.weighted_response==b.weighted_response and a.response_squares==b.response_squares
    assert a.keys==b.keys==[0] and va!=vb
    assert ca==cb=={'response_records_read':3,'statistics_updates':1}
    assert va==[(1,3.0),(2,4.0)]


def test_sparse_evaluation_counts_unsafe_and_empty_without_fabricated_full_grid():
    public=public_fixture()
    truth={'uncertain_keys':[],'feasible_keys':[0],'optimum_lower_exact':'1/2','optimum_upper_exact':'1/2'}
    rec={'selected_keys':[0,1],'recommended_keys':[0,1],'accepted_keys':[0,1],
         'numerical_abstention':False,'ambiguous_numeric_designs_abstained':0}
    unsafe=evaluate_subset(public,rec,truth)
    assert unsafe['unsafe'] and unsafe['feasible_hypervolume_exact']=='1/2'
    assert not any(unsafe['safe_quality_success'].values())
    empty=evaluate_subset(public,dict(rec,recommended_keys=[],accepted_keys=[]),truth)
    assert empty['empty'] and not empty['unsafe']
    assert not any(empty['safe_quality_success'].values())
