"""Read-only evidence validation for the completed v3.19 calibration delivery.

No production kernel, response parser, fitting, reference quadrature or test
runner is imported or executed. Run only after all final records are present.
"""
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/reliable_quantile_inversion'
REPORT=ROOT/'outputs/reliable_quantile_inversion_summary'
OUTPUT=ROOT/'audit/reliable_quantile_inversion_delivery_validation.json'
ZERO=('new_scalar_responses','old_response_values_parsed','new_statistical_fits',
      'new_recommendations','new_performance_evaluations','real_domain_calibrations','random_generator_calls')
ENTRIES=('README.md','Review_and_Decisions.md','Research_Plan_v3.19.md','Unified_Pipeline_v3.19.md',
         'Progress_20260910_ReliableQuantileInversion.md')


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def verify(base,mapping):
    base=Path(base).resolve()
    for name,digest in mapping.items():
        path=(base/name).resolve()
        assert path.is_relative_to(base) and sha(path)==digest,name


def complete_files(directory,record,filename):
    assert record['status']=='completed'
    verify(directory,record['files'])
    actual={path.relative_to(directory).as_posix() for path in directory.rglob('*') if path.is_file()}
    assert set(record['files'])==actual-{filename}


def bound_review(name):
    record=read(ROOT/name)
    assert record['status'].startswith('passed'),name
    assert record['source_hashes'],name
    verify(ROOT,record['source_hashes'])
    return record


def pair(value):
    lower,upper=map(F,value);assert 0<=lower<=upper<=1
    return lower,upper


def sign(value):
    lower,upper=pair(value)
    return 'below_target' if upper<F(19,20) else 'at_or_above_target' if lower>=F(19,20) else 'undetermined'


def verify_bracket(bracket):
    assert F(bracket['lower_exact'])<F(bracket['upper_exact'])
    assert sign(bracket['lower_cdf_interval'])=='below_target'
    assert sign(bracket['upper_cdf_interval'])=='at_or_above_target'


def verify_results(complete,audit,summary):
    totals=Counter();rank_rows=[];query_index={};expected_history=[];work_rows=[]
    for rank in (1,2):
        directory=SOURCE/f'rank{rank}'
        rank_complete=read(directory/'complete.json');complete_files(directory,rank_complete,'complete.json')
        result=read(directory/'result.json');assert result['status']=='completed' and result['failure'] is None
        for key,value in dict(rank=rank,design_count=9,sample_count=9,control_variables=1,candidate_levels=9,
                              residual_degrees_of_freedom=9-rank,fold_factor=rank,
                              shared_seconds_limit=120,cumulative_leaf_limit=65536,maximum_successful_bisections=9).items():
            assert result[key]==value,key
        assert result['resource_role']=='deterministic_internal_calibration_not_simulation_budget'
        assert result['simulation_evaluation_budget_used']==result['state_serializations_during_computation']==0
        assert F(result['target_probability_exact'])==F(19,20) and F(result['critical_width_target_exact'])==F(1,100)
        assert result['failed_root_attempt_count']==result['failed_atomic_split_count']==0
        for key in ZERO:assert result[key]==0,key
        assert summary['geometries'][rank-1]=={key:value for key,value in result.items() if key!='query_records'}
        bracket=result['initial_bracket'];verify_bracket(bracket)
        assert (F(bracket['lower_exact']),F(bracket['upper_exact']))==(F(4),F(8))
        queries=result['query_records'];assert [q['query_id'] for q in queries]==list(range(len(queries)))
        cumulative=nodes=splits=decisions=successes=0;work=Counter()
        expected_history.append(dict(rank=rank,cumulative_leaves=0,compute_seconds=0.,width_exact='4',
                                     source='initial_authenticated_endpoints',query_id=None))
        for query in queries:
            query_id=query['query_id'];prefix=f'queries/query{query_id:03d}'
            assert read(directory/prefix/'record.json')==query
            state=read(directory/prefix/'partition.json')
            assert state['geometry']==read(directory/'geometry.json')
            assert query['bracket_before']==bracket
            critical=F(query['critical_exact']);assert critical==(F(bracket['lower_exact'])+F(bracket['upper_exact']))/2
            assert list(map(F,state['critical_values_exact']))==[critical]
            final=query['final_summary']
            for key,value in final.items():assert state[key]==value,key
            assert 'frozen at this query' in state['query_summary_scope']
            leaves=final['leaf_count'];assert leaves==final['step_count']+1==len(state['leaf_ids'])
            assert len(state['nodes'])==2*leaves-1
            assert [node['id'] for node in state['nodes']]==list(range(len(state['nodes'])))
            assert all(len(node['cdf_enclosures'])==len(node['intrinsic_bounds'])==1 for node in state['nodes'])
            cumulative+=leaves;nodes+=len(state['nodes']);splits+=final['step_count']
            assert query['cumulative_leaf_count_at_end']==cumulative<=65536
            assert len(query['timed_split_trace'])==final['step_count']
            assert len(query['decision_trace'])==leaves
            assert all(row['before_seconds']<120 for row in query['timed_split_trace'])
            assert query['root_before_seconds']<120
            inside=pair(final['inside_probability_bounds'][0]);tail=F(final['tail_mass_upper_exact'])
            assert 0<=tail<=F(1,1000000)
            assert pair(final['probability_bounds'][0])==(inside[0],min(F(1),inside[1]+tail))
            assert query['decision_cdf_interval']==final['probability_bounds'][0]
            assert query['decision']==sign(query['decision_cdf_interval'])
            assert query['status']=='decided' and query['decision']!='undetermined'
            width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
            for index,decision in enumerate(query['decision_trace']):
                assert decision['after_successful_splits']==index and decision['bracket_before']==bracket
                assert decision['decision']==sign(decision['cdf_interval'])
                if index<leaves-1:assert decision['decision']=='undetermined'
                expected_history.append(dict(rank=rank,query_id=query_id,cumulative_leaves=decision['cumulative_leaf_count'],
                    compute_seconds=decision['observed_at_seconds'],width_exact=str(width),source='decision_before_update'))
            decisions+=len(query['decision_trace'])
            after=query['bracket_after'];endpoint='lower' if query['decision']=='below_target' else 'upper'
            other='upper' if endpoint=='lower' else 'lower'
            assert F(after[endpoint+'_exact'])==critical and after[endpoint+'_cdf_interval']==query['decision_cdf_interval']
            assert after[endpoint+'_source']=={'kind':'query','query_id':query_id}
            for suffix in ('_exact','_cdf_interval','_source'):assert after[other+suffix]==bracket[other+suffix]
            verify_bracket(after);assert F(after['upper_exact'])-F(after['lower_exact'])==width/2
            bracket=after;successes+=1
            expected_history.append(dict(rank=rank,query_id=query_id,cumulative_leaves=cumulative,
                compute_seconds=query['terminal_seconds'],width_exact=str(width/2),source='query_terminal'))
            query_index[(rank,query_id)]=query
            for key,value in final['cost_counts'].items():
                if key=='all_attempts':work.update({'all_attempts.'+k:v for k,v in value.items()})
                else:assert type(value) is int and value>=0;work[key]+=value
        assert cumulative==len(queries)+splits==result['cumulative_leaf_count']
        assert result['successful_bisections']==successes==len(queries)==result['query_count']==9
        assert result['query_root_attempt_count']==result['initialized_query_count']==result['root_constructor_return_count']==len(queries)
        assert result['successful_atomic_split_count']==result['atomic_split_return_count']==splits
        width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
        assert bracket==result['final_bracket'] and width==F(result['critical_bracket_width_exact'])==F(1,128)
        assert result['critical_precision_met'] is True and width<=F(1,100)
        assert result['valid_upper_bound_preserved'] is True and result['stop_reason']=='critical_precision_met'
        assert rank_complete['stop_reason']==result['stop_reason']
        assert result['atomic_operations_finished_after_deadline']==[] and result['deadline_overrun_seconds']==0
        check=audit['geometry_checks'][rank-1]
        for field,value in dict(rank=rank,queries_checked=len(queries),nodes_checked=nodes,cumulative_leaves_checked=cumulative,
                                split_steps_checked=splits,successful_bisections=successes,critical_width_exact=str(width),
                                critical_precision_met=True,final_bracket=bracket,compute_seconds=result['compute_seconds']).items():
            assert check[field]==value,field
        for qcheck,query in zip(check['query_checks'],queries):
            assert qcheck['query_id']==query['query_id'] and qcheck['critical_exact']==query['critical_exact']
            assert qcheck['nodes_checked']==2*query['final_summary']['leaf_count']-1
            assert qcheck['decision']==query['decision']
        expected_history.append(dict(rank=rank,query_id=None,cumulative_leaves=cumulative,
            compute_seconds=result['compute_seconds'],width_exact=str(width),source='controller_terminal'))
        costs=read(directory/'costs.json')
        assert costs['compute_seconds']==result['compute_seconds'] and costs['geometry_preparation_seconds']==result['geometry_preparation_seconds']
        assert costs['state_serializations_during_computation']==0 and costs['serialization_excludes_this_cost_file_and_hash_binding'] is True
        rank_rows.append({'rank':rank,'queries':len(queries),'nodes':nodes,'cumulative_leaves':cumulative,'splits':splits,
                          'final_bracket':bracket,'critical_width_exact':str(width),'critical_precision_met':True,
                          'compute_seconds':result['compute_seconds'],'work_counts':dict(work)})
        work_rows.extend(dict(rank=rank,counter=key,count=value) for key,value in sorted(work.items()))
        totals.update(queries=len(queries),nodes=nodes,leaves=cumulative,splits=splits,decisions=decisions)
    assert dict(totals)=={'queries':18,'nodes':4222,'leaves':2120,'splits':2102,'decisions':2120}
    for field,key in [('queries_checked','queries'),('nodes_checked','nodes'),('leaf_boxes_checked','leaves'),
                      ('split_steps_checked','splits'),('decision_records_checked','decisions')]:assert audit[field]==totals[key]
    return totals,rank_rows,query_index,expected_history,work_rows


def verify_report(query_index,history,work_rows,rank_rows):
    completion=read(REPORT/'completion.json');complete_files(REPORT,completion,'completion.json')
    provenance=read(REPORT/'provenance.json');verify(ROOT,provenance['source_hashes'])
    assert provenance['report_generator_sha256']==sha(ROOT/'audit/summarize_reliable_quantile_inversion.py')
    assert provenance['source_hashes']['reviews/reliable_quantile_inversion_output_independent_audit.json']==sha(ROOT/'reviews/reliable_quantile_inversion_output_independent_audit.json')
    assert provenance['new_integral_evaluations']==provenance['reference_integrals_executed']==provenance['simulation_evaluations']==0
    data=read(REPORT/'report_data.json')
    assert data['simulation_evaluations']==0 and data['no_new_integrals_or_reference_evaluations'] is True
    assert data['probability_display_decimal_places']==12
    assert data['probability_display_rounding']=='outward: lower floor, upper ceiling'
    assert len(data['query_rows'])==len(query_index)==18
    assert {(row['rank'],row['query_id']) for row in data['query_rows']}==set(query_index)
    for row in data['query_rows']:
        query=query_index[(row['rank'],row['query_id'])]
        assert row['critical_exact']==query['critical_exact'] and row['decision']==query['decision']
        assert row['cdf_interval_exact']==query['decision_cdf_interval']
        lo,hi=pair(row['cdf_interval_exact']);display_lo,display_hi=map(F,row['cdf_display'])
        quantum=10**12
        assert display_lo==F((lo*quantum).__floor__(),quantum)
        assert display_hi==F(-(-hi*quantum).__floor__(),quantum)
        assert row['query_terminal_leaves']==query['final_summary']['leaf_count']
        assert row['query_nodes']==2*query['final_summary']['leaf_count']-1
        assert row['cumulative_leaves']==query['cumulative_leaf_count_at_end']
        assert row['query_compute_seconds']==query['query_compute_seconds']
    assert data['critical_width_history']==history and len(history)==2142
    assert data['work_count_rows']==work_rows
    assert len(data['geometries'])==2
    for row,expected in zip(data['geometries'],rank_rows):
        assert row['rank']==expected['rank'] and row['final_bracket']==expected['final_bracket']
        assert row['critical_precision_met'] is True and row['critical_bracket_width_exact']==expected['critical_width_exact']
        assert row['cumulative_query_cost_counts']==expected['work_counts']
    checked=bound_review('reviews/reliable_quantile_inversion_report_check.json')
    for key,value in dict(geometry_rows_checked=2,query_rows_checked=18,probability_endpoints_checked=36,
                          work_count_rows_checked=len(work_rows),critical_width_history_points_checked=len(history),
                          decision_records_checked=2120,timed_splits_checked=2102).items():assert checked[key]==value,key
    assert checked['source_hashes']['outputs/reliable_quantile_inversion_summary/report_data.json']==sha(REPORT/'report_data.json')
    return checked


def collect_current_paths(pre,output):
    paths={ROOT/name for name in (*ENTRIES,pre['source_validation_path'])}
    def transient(path):
        return any('__pycache__'==part or '_tmp_' in part or part.startswith('pytest_') for part in path.parts) or path.suffix in ('.pyc','.tmp')
    for folder in ('research_v3','research_v3/tests','reviews','audit'):
        for path in (ROOT/folder).glob('*reliable_quantile_inversion*'):
            if transient(path):continue
            if path.is_file() and path!=output:paths.add(path)
            elif path.is_dir():paths.update(p for p in path.rglob('*') if p.is_file() and not transient(p))
    for directory in (SOURCE,REPORT):paths.update(p for p in directory.rglob('*') if p.is_file() and not transient(p))
    assert all(path.exists() for path in paths)
    return {path.relative_to(ROOT).as_posix():sha(path) for path in sorted(paths)}


def main():
    if OUTPUT.exists():raise FileExistsError('Final validation already exists')
    started=time.monotonic()
    complete=read(SOURCE/'complete.json');complete_files(SOURCE,complete,'complete.json')
    assert complete['formal_geometry_executions']==2
    protocol=read(SOURCE/'protocol.json');summary=read(SOURCE/'summary.json')
    assert summary['status']=='completed' and summary['formal_geometry_executions']==len(summary['geometries'])==2
    verify(ROOT,protocol['source_hashes']);verify(SOURCE/'source_snapshot',protocol['source_hashes'])
    verify(ROOT,protocol['pre_execution_evidence_hashes']);verify(ROOT,protocol['previous_artifact_hashes'])
    assert protocol['formal_executions_per_rank']==1 and protocol['ranks_in_execution_order']==[1,2]
    assert protocol['seconds_per_geometry_including_preparation']==120 and protocol['cumulative_leaf_limit_per_geometry']==65536
    assert protocol['resource_role']=='internal_numerical_work_and_time_caps_not_simulation_evaluation_budget'
    assert protocol['simulation_evaluation_budget_used']==protocol['previous_integrals_repeated']==protocol['new_reference_integrals']==0
    for obj in (complete,protocol,summary):
        for key in ZERO:assert obj[key]==0,key
    tests=read(ROOT/'audit/reliable_quantile_inversion_pytest_result.json')
    assert tests['status']=='passed' and tests['exit_code']==0 and tests['passed']==1056
    assert not tests['sources_changed_during_tests'] and tests['formal_two_geometry_integrals_executed_by_this_command']==0
    assert re.search(r'\b1056 passed\b',tests['full_output'])
    verify(ROOT,tests['source_hashes'])
    for name in protocol['pre_execution_evidence_hashes']:assert read(ROOT/name)['status'].startswith('passed')
    prereview=read(ROOT/'reviews/reliable_quantile_inversion_pre_execution_review.json')
    for name,digest in protocol['source_hashes'].items():assert prereview['source_hashes'][name]==digest
    audit_path=ROOT/'reviews/reliable_quantile_inversion_output_independent_audit.json';audit=read(audit_path)
    assert audit['status'].startswith('passed') and audit['audit_mode']=='full' and audit['audit_unresolved_count']==0
    assert audit['audit_source_sha256']==sha(ROOT/'reviews/audit_reliable_quantile_inversion.py')==sha(ROOT/'reviews/reliable_quantile_inversion_audit_execution_source_snapshot.py')
    for name,key in [('complete.json','source_complete_sha256'),('summary.json','summary_sha256'),
                     ('protocol.json','protocol_sha256'),('events.jsonl','events_sha256')]:assert audit[key]==sha(SOURCE/name)
    assert audit['output_sha256']==complete['files'];verify(ROOT,audit['production_source_hashes'])
    assert audit['production_source_hashes']==protocol['source_hashes']
    assert audit['simulation_evaluation_budget_used']==audit['new_reference_integrals']==audit['old_reference_integrals_repeated']==audit['old_endpoint_integrals_repeated']==0
    refs=audit['reference_reuse']
    assert refs['conditions_preserved']==10 and refs['previously_completed']==7 and refs['previously_unfinished']==3
    assert refs['new_query_reference_comparisons']==0 and refs['source_sha256']==sha(ROOT/'reviews/directional_quantile_reference_integrals.json')
    attempt=read(ROOT/'reviews/reliable_quantile_inversion_audit_initial_full_attempt.json')
    assert attempt['status']=='failed_audit_single_c_adapter_before_node_checks' and attempt['exit_code']==1
    assert attempt['audit_source_sha256']==sha(ROOT/attempt['actual_source_snapshot'])
    assert attempt['source_complete_sha256']==audit['source_complete_sha256']
    assert attempt['new_node_checks_completed']==attempt['formal_producer_reruns']==attempt['new_reference_integrals']==0
    totals,ranks,queries,history,work=verify_results(complete,audit,summary)
    display=verify_report(queries,history,work,ranks)
    next_check=bound_review('reviews/reliable_quantile_inversion_next_candidate_check.json')
    qa=read(ROOT/'audit/reliable_quantile_inversion_visual_qa.json')
    assert qa['status']=='passed' and qa['image_sha256']==sha(REPORT/'critical_width_work_and_time.png')
    with (REPORT/'critical_width_work_and_time.png').open('rb') as stream:png=stream.read(24)
    assert png[:8]==b'\x89PNG\r\n\x1a\n' and png[12:16]==b'IHDR'
    assert qa['image_dimensions']==[int.from_bytes(png[16:20],'big'),int.from_bytes(png[20:24],'big')]
    pre=read(ROOT/'audit/reliable_quantile_inversion_preservation_precheck.json')
    assert pre['status']=='passed' and pre['source_validation_sha256']==sha(ROOT/pre['source_validation_path'])
    previous=read(ROOT/pre['source_validation_path']);assert previous['status']=='passed' and previous['current_plan']=='v3.18'
    merged=dict(previous['previous_artifacts_preserved'])
    for name,digest in previous['file_sha256'].items():
        assert name not in merged or merged[name]==digest;merged[name]=digest
    assert merged==pre['file_sha256'] and len(merged)==pre['distinct_files_checked']==5803
    preserved={name:digest for name,digest in merged.items() if name not in ('README.md','Review_and_Decisions.md')}
    assert len(preserved)==5801;verify(ROOT,preserved)
    for archive in (pre['previous_archive_preserved'],pre['original_zip']):
        path=Path(archive['path']);path=path if path.is_absolute() else ROOT/path
        assert sha(path)==archive['sha256'] and path.stat().st_size==archive['bytes']
    archive=pre['previous_archive_preserved'];assert archive['bytes']==707168773 and archive['sha256']=='f602136abedb93d8a4143d6cb37c4de122ec68cd3da7f56a7673243fdf3ba82a'
    archive_path=ROOT/archive['path'];assert archive_path.with_suffix('.zip.sha256').read_text(encoding='utf-8').split()==[archive['sha256'],archive_path.name]
    assert pre['original_zip']['bytes']==111488 and pre['original_zip']['sha256']=='e9ab1c64d6ec527ed01520e3545633a936e7b822bfc8abdd4264b71487ca1475'
    repo=ROOT.parent/'Final_Submission'
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
    changes=subprocess.check_output(['git','status','--short','--untracked-files=no'],cwd=repo,text=True).splitlines()
    assert head==pre['original_repository']['head']=='0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not changes
    for name in ENTRIES:assert (ROOT/name).is_file()
    assert 'Research_Plan_v3.19.md' in (ROOT/'README.md').read_text(encoding='utf-8')
    assert 'Unified_Pipeline_v3.19.md' in (ROOT/'README.md').read_text(encoding='utf-8')
    files=collect_current_paths(pre,OUTPUT)
    result={'status':'passed','current_plan':'v3.19','completed_at_utc':datetime.now(timezone.utc).isoformat(),
            'study_role':protocol['study_role'],'full_suite_passed':tests['passed'],
            'formal_geometry_executions':2,'query_count':totals['queries'],'all_new_nodes_independently_checked':totals['nodes'],
            'cumulative_leaves_checked':totals['leaves'],'successful_splits_checked':totals['splits'],'decision_records_checked':totals['decisions'],
            'critical_precision_met_by_rank':[row['critical_precision_met'] for row in ranks],
            'critical_bracket_widths_exact':[row['critical_width_exact'] for row in ranks],
            'final_brackets_by_rank':[row['final_bracket'] for row in ranks],
            'simulation_evaluation_budget_used':0,'resource_role':protocol['resource_role'],
            'prior_reference_conditions_preserved':10,'old_completed_reference_conditions_preserved':7,
            'old_unfinished_reference_conditions_retained':3,'new_reference_integrals':0,**{key:0 for key in ZERO},
            'audit_unresolved_count':0,'independent_full_audit_sha256':sha(audit_path),
            'independent_full_audit_seconds':audit['elapsed_seconds_total'],'audit_initial_adapter_failure_preserved':True,
            'report_display_check_sha256':sha(ROOT/'reviews/reliable_quantile_inversion_report_check.json'),
            'next_candidate_check_sha256':sha(ROOT/'reviews/reliable_quantile_inversion_next_candidate_check.json'),
            'visual_qa_sha256':sha(ROOT/'audit/reliable_quantile_inversion_visual_qa.json'),
            'previous_artifacts_preserved':preserved,'historical_files_preserved':len(preserved),
            'previous_archive_preserved':pre['previous_archive_preserved'],'original_zip':pre['original_zip'],
            'original_repository':{'head':head,'tracked_changes':changes},'file_sha256':files,'bound_current_files':len(files),
            'scientific_manuscript_unchanged':True,'overall_research_goal_achieved':False,
            'submission_ready':False,'next_study_executed':False,
            'validation_scope':'Only saved exact numeric identities, complete file/source/evidence bindings and historical byte hashes; no repeated whole-node special-function audit, no raw numerical parsing, simulation, fitting, recommendation, reference integral or test rerun.',
            'validation_seconds':time.monotonic()-started}
    with OUTPUT.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({key:result[key] for key in ('status','current_plan','full_suite_passed','query_count','all_new_nodes_independently_checked',
        'cumulative_leaves_checked','critical_precision_met_by_rank','historical_files_preserved','bound_current_files','validation_seconds')},ensure_ascii=False))


if __name__=='__main__':main()
