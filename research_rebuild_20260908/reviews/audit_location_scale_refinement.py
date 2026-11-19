"""Independent geometric audit of deterministic numerical refinement only."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import argparse
import hashlib
import json

import mpmath as mp

from audit_location_scale_outputs import box_tuple, certify_discard, verify_split, vertical_strip_hv


def audit(directory):
    protocol=json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    source=Path(protocol['source_experiment'])
    assert hashlib.sha256((source/'protocol.json').read_bytes()).hexdigest()==protocol['source_protocol_sha256']
    assert hashlib.sha256((source/'execution_events.jsonl').read_bytes()).hexdigest()==protocol['source_event_file_sha256']
    original_protocol=json.loads((source/'protocol.json').read_text(encoding='utf8'))
    parameters=protocol['replay_parameters']
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((directory/'source_snapshot'/name).read_bytes()).hexdigest()==digest
    for name in ('location_scale_reference.py','certified_numeric.py'):
        assert protocol['source_hashes'][name]==original_protocol['source_hashes'][name]
    domain=tuple(map(F,parameters['theta_bounds']+parameters['variance_multiplier_bounds']))
    originals={}
    for line in (source/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
        event=json.loads(line)
        if event['state']=='inference_updated':
            originals[event['run_id'],event['iteration']]=event
    covers,prepared,frozen={},set(),{}
    operations=Counter()
    differences=[]
    minimum_margin=None
    final_marker=False
    for line in (directory/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
        event=json.loads(line)
        if event['state']=='all_replay_recommendations_frozen':
            assert event['snapshots']==len(frozen)
            assert event['new_trajectory_calls']==0
            final_marker=True
            continue
        assert not final_marker
        name=event['run_id']
        cover=covers.setdefault(name,Counter({domain:1}))
        if event['state']=='replay_prepared':
            identity=(name,event['iteration'])
            assert identity not in prepared and event['new_trajectory_calls']==0
            assert event['pre_response_prediction']==originals[identity]['prediction']
            prepared.add(identity)
        elif event['state']=='inference_updated':
            identity=(name,event['iteration'])
            original=originals[identity]
            assert identity in prepared
            assert event['response']==original['response'] and event['prediction']==original['prediction']
            assert event['inference_state']['statistics']==original['inference_state']['statistics']
            assert event['original_recommendation']==original['recommendation']
            for operation in event['inference_state']['last_cover_operations']:
                kind=operation['operation']
                operations[kind]+=1
                if kind=='split':
                    parent=box_tuple(operation['parent'])
                    children=tuple(map(box_tuple,operation['children']))
                    assert cover[parent]==1
                    del cover[parent]
                    verify_split(parent,children)
                    cover.update(children)
                elif kind=='discard':
                    box=box_tuple(operation['box'])
                    assert cover[box]==1
                    prefix=originals[name,operation['historical_time_index']]['inference_state']['statistics']
                    stats=tuple([prefix['count']]+[F(prefix[field]) for field in (
                        'precision','weighted_location','weighted_square','predictive_square_loss','rounding_error_bound')])
                    margin,_=certify_discard(box,stats,F(operation['lower_bound']))
                    minimum_margin=margin if minimum_margin is None else min(minimum_margin,margin)
                    del cover[box]
                else:
                    raise AssertionError('Unknown box operation')
            assert Counter(map(box_tuple,event['inference_state']['outer_boxes']))==cover
            assert len(cover)<=parameters['max_boxes']
            assert event['inference_state']['last_update_work']['profile_evaluations']<=parameters['max_profile_evaluations']
            diff=[F(new)-F(old) for new,old in zip(event['recommendation']['lower_probabilities'],
                                                original['recommendation']['lower_probabilities'])]
            assert diff==list(map(F,event['probability_lower_bound_differences']))
            differences.extend(diff)
        elif event['state']=='recommendation_frozen':
            path=directory/event['relative_path']
            assert hashlib.sha256(path.read_bytes()).hexdigest()==event['sha256']
            frozen[name,event['budget']]=json.loads(path.read_text(encoding='utf8'))
        else:
            raise AssertionError('Replay must contain no simulator reservations or observations')
    assert final_marker
    objectives=tuple(tuple(map(F,row)) for row in parameters['objectives'])
    original_rows={(row['run_id'],row['budget']):row for row in json.loads((source/'run_results.json').read_text(encoding='utf8'))}
    rows=json.loads((directory/'run_results.json').read_text(encoding='utf8'))
    for row in rows:
        identity=(row['run_id'],row['budget'])
        original=original_rows[identity]
        result=frozen[identity]
        copied=directory/'original_recommendations'/f'{identity[0]}_n{identity[1]}.json'
        assert hashlib.sha256(copied.read_bytes()).hexdigest()==original['recommendation_sha256']
        assert row['refined_recommendation']==result['recommendation']
        assert row['original_recommendation']==original['recommendation']
        feasible=set(original['true_feasible_keys'])
        keys=row['refined_recommendation']['keys']
        value=vertical_strip_hv(objectives,tuple(key for key in keys if key in feasible))
        assert float(value)==row['refined_feasible_hypervolume']
        assert float(value-F(original['feasible_hypervolume_exact']))==row['feasible_hypervolume_change']
        assert any(key not in feasible for key in keys)==row['refined_unsafe_terminal']
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    assert summary['replayed_existing_responses']==len(prepared)==len(originals)
    assert summary['new_online_trajectory_calls']==summary['new_independent_evaluation_calls']==0
    assert summary['point_time_probability_bound_decreases']==sum(d<0 for d in differences)
    assert summary['refined_abstention_count']==sum(row['refined_abstention'] for row in rows)
    return {'reused_original_responses':len(prepared),'nested_terminal_rows':len(rows),
            'original_predictions_responses_and_statistics_unchanged':True,
            'all_refined_cover_operations_independently_verified':dict(operations),
            'minimum_independent_rational_discard_margin':float(minimum_margin),
            'all_original_recommendations_preserved':True,'all_frozen_recommendations_and_hypervolumes_checked':True,
            'point_time_probability_bound_decreases':sum(d<0 for d in differences),
            'original_abstentions':summary['original_abstention_count'],
            'refined_abstentions':summary['refined_abstention_count'],
            'new_simulator_calls':0,'production_inference_imported':False,
            'scope':'geometric and record audit; probability formula is unchanged from the independently audited core'}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with mp.workdps(160):
        result=json.dumps(audit(args.directory),indent=2)
    if args.output:
        args.output.write_text(result+'\n',encoding='utf8')
    print(result)
